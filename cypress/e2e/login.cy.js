function login(username, password) {
  cy.visit('/')
  // cy.type() menolak teks kosong, jadi dilewati
  if (username) cy.get('#username').type(username)
  if (password) cy.get('#password').type(password)
  cy.get('#btn-login').click()
}

describe('Pengujian Sistem Login Mahasiswa', () => {
  it('TC-01 login valid', () => {
    login('student01', '123456')
    cy.url().should('include', '/dashboard')
    cy.get('#judul').should('have.text', 'Dashboard')
  })

  const kasusGagal = [
    ['TC-02', 'student01', 'abc123', 'Password salah'],
    ['TC-03', 'ghostuser', 'test123', 'Username tidak ditemukan'],
    ['TC-04', '', '', 'Field tidak boleh kosong'],
  ]

  kasusGagal.forEach(([id, username, password, pesan]) => {
    it(`${id} ${pesan}`, () => {
      login(username, password)
      cy.get('#pesan').should('have.text', pesan)
    })
  })

  it('TC-05 logout', () => {
    login('student01', '123456')
    cy.get('#btn-logout').click()
    cy.get('#btn-konfirmasi').click()
    cy.get('#btn-login').should('be.visible')
    cy.visit('/dashboard') // sesi harus sudah berakhir
    cy.get('#btn-login').should('be.visible')
  })
})
